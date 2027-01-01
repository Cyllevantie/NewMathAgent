"""Run declared experiments and bind observed execution facts to the result registry."""
import csv
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import uuid
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path

from lib.check_coverage import record_many, row
from lib.utils.workspace_io import path_in, sha, write_json


VERSION = 1
WRITER = "lib.result_contract.execute"
KINDS = {"observed", "allocated", "fitted", "predicted", "oracle"}
TOKEN = re.compile(r"\{partition:([a-z][a-z0-9_-]*)\}")
METRIC = re.compile(r"\{metric:([a-z][a-z0-9_.-]*)\}")


def _digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":"), allow_nan=False).encode("utf-8")).hexdigest()


def _time(value):
    if isinstance(value, bool):
        raise ValueError("A time value cannot be boolean")
    try:
        number = Decimal(str(value))
        if not number.is_finite():
            raise ValueError("Nonfinite time")
        return "numeric", number
    except (TypeError, ValueError, InvalidOperation):
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc)
        return "datetime", parsed


def _ordered(value, reference):
    left, right = _time(value), _time(reference)
    if left[0] != right[0]:
        raise ValueError("Time scales must agree")
    return left[1], right[1]


def _rows(root, declaration, time_mode):
    source = path_in(root, declaration["source"])
    if source.suffix.lower() == ".csv":
        with source.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            columns, rows = reader.fieldnames, list(reader)
    elif source.suffix.lower() == ".json":
        rows = json.loads(source.read_text(encoding="utf-8-sig"))
        columns = list(rows[0]) if isinstance(rows, list) and rows else []
    else:
        raise ValueError("Execution partitions support CSV or JSON row arrays")
    if not columns or not rows or not all(isinstance(item, dict) for item in rows):
        raise ValueError("Partition source must contain object rows")
    case_column = declaration["case_column"]
    if any(case_column not in item for item in rows):
        raise ValueError("Missing actual case column")
    if time_mode == "static":
        if any(key in declaration for key in ("time_column", "start", "end")):
            raise ValueError("Static partitions provide all rows without time-window certification")
        selected = rows
    else:
        time_column = declaration["time_column"]
        start, end = declaration["start"], declaration["end"]
        if _ordered(start, end)[0] > _ordered(start, end)[1]:
            raise ValueError("Partition start is after end")
        selected = []
        for item in rows:
            if time_column not in item:
                raise ValueError("Missing actual time column")
            low, high = _ordered(item[time_column], start), _ordered(item[time_column], end)
            if low[0] >= low[1] and high[0] <= high[1]:
                selected.append(item)
    if not selected:
        raise ValueError("Empty execution partition")
    cases = [json.dumps(item[case_column], sort_keys=True, ensure_ascii=False) for item in selected]
    if any(item[case_column] in (None, "") for item in selected):
        raise ValueError("Empty actual case ID")
    counts = dict(sorted(Counter(cases).items()))
    facts = dict(source=declaration["source"], role=declaration["role"],
                 time_mode=time_mode, case_column=case_column, count=len(selected), rows_sha256=_digest(selected),
                 case_counts=counts, case_order_sha256=_digest(cases),
                 case_multiset_sha256=_digest(counts), duplicate_count=len(cases)-len(counts))
    if time_mode == "temporal":
        times = sorted((item[time_column] for item in selected), key=lambda value: _time(value)[1])
        facts.update(time_column=time_column, selector=dict(start=start, end=end), time_min=times[0], time_max=times[-1])
    else:
        facts["selector"] = {"all_rows": True}
    if source.suffix.lower() == ".csv":
        output = io.StringIO(newline="")
        writer = csv.DictWriter(output, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(selected)
        payload = output.getvalue().encode("utf-8")
    else:
        payload = json.dumps(selected, ensure_ascii=False, allow_nan=False).encode("utf-8")
    facts["provided_sha256"] = hashlib.sha256(payload).hexdigest()
    return facts, selected, payload, source.suffix.lower()


def _definition(root, spec):
    from .primitives import read

    design = spec.get("experiment")
    if (not isinstance(design, dict) or type(design.get("schema_version")) is not int
            or design["schema_version"] != VERSION):
        raise ValueError("Unsupported experiment schema_version")
    if design.get("importance") not in {"primary", "strong"}:
        raise ValueError("Experiment scope must be primary or strong")
    if design.get("source_kind") not in KINDS:
        raise ValueError("Declare observed/allocated/fitted/predicted/oracle source_kind")
    if design.get("time_mode") not in {"static", "temporal"} or not isinstance(design.get("partitions"), dict):
        raise ValueError("Experiment needs explicit static/temporal time_mode and partitions")
    if design["time_mode"] == "temporal":
        _time(design["decision_at"])
    elif "decision_at" in design:
        raise ValueError("Static execution does not certify replay decision_at")
    parameters = read(root, design["parameters"])
    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be a JSON object")
    producer = design["producer"]
    validator = read(root, design.get("validation_spec", "results/validation-spec.json"))
    if validator.get("kind") != "custom":
        raise ValueError("Experiment requires one common custom evaluator")
    evaluator = design["evaluator"]
    if evaluator["partition"] not in design["partitions"]:
        raise ValueError("Evaluator partition is not declared")
    if not isinstance(producer, list) or not producer or not all(isinstance(x, str) for x in producer):
        raise ValueError("Producer needs a Python script and argv array")
    if path_in(root, producer[0]).suffix != ".py" or producer[0] not in spec["scripts"]:
        raise ValueError("Producer script must be a declared Python producer")
    evaluator_args = evaluator["argv"]
    if not isinstance(evaluator_args, list) or not all(isinstance(x, str) for x in evaluator_args):
        raise ValueError("Evaluator argv must be a string array")
    metric_sources = {item["id"]: item["source"] for item in spec["metrics"]}
    evaluated = set()
    for argument in evaluator_args:
        matched = METRIC.fullmatch(argument)
        if matched:
            if matched.group(1) not in metric_sources:
                raise ValueError("Unknown metric argv placeholder")
            evaluated.add(metric_sources[matched.group(1)])
    if evaluated != set(metric_sources.values()):
        raise ValueError("Common evaluator must receive every metric source through argv")
    if "{parameters}" not in producer:
        raise ValueError("Producer must receive the actual parameter file")
    for name, declaration in design["partitions"].items():
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", name) or declaration.get("role") not in {"fit", "select", "evaluate"}:
            raise ValueError("Partition needs a stable name and fit/select/evaluate role")
        token = "{partition:"+name+"}"
        receiver = evaluator_args if declaration["role"] == "evaluate" else producer
        if token not in receiver:
            raise ValueError("Every actual partition must be passed to its declared process")
    if design["partitions"][evaluator["partition"]]["role"] != "evaluate":
        raise ValueError("Common evaluator needs an evaluate partition")
    return design, parameters, validator


def _paths(spec, design, validator, spec_path):
    return set(spec["inputs"] + spec["scripts"] + [spec_path, design["parameters"],
               design.get("validation_spec", "results/validation-spec.json"), validator["script"]] +
               validator["inputs"] + [item["source"] for item in design["partitions"].values()])


def _inputs(root, paths):
    return {name: sha(path_in(root, name)) for name in sorted(paths)}


def _immutable(spec, design, validator, spec_path):
    protected = set(spec["inputs"] + spec["scripts"] + [spec_path, design["parameters"],
                    design.get("validation_spec", "results/validation-spec.json"), validator["script"]] +
                    [item["source"] for item in design["partitions"].values()])
    outputs = {item["source"] for item in spec["metrics"]}
    return (_paths(spec, design, validator, spec_path) - outputs) | protected


def _expand(root, arguments, materialized, parameters, spec):
    actual = []
    for argument in arguments:
        if argument == "{parameters}":
            actual.append(str(parameters))
        elif TOKEN.fullmatch(argument):
            actual.append(str(materialized[TOKEN.fullmatch(argument).group(1)]))
        elif METRIC.fullmatch(argument):
            key = METRIC.fullmatch(argument).group(1)
            source = next((item["source"] for item in spec["metrics"] if item["id"] == key), None)
            if source is None:
                raise ValueError("Unknown metric argv placeholder: "+key)
            actual.append(str(path_in(root, source)))
        elif "{" in argument or "}" in argument:
            raise ValueError("Only complete partition/parameter argv placeholders are supported")
        else:
            actual.append(argument)
    return actual


def execute(root, spec_path="results/metric-spec.json", *, registry_path="results/registry.json"):
    """Provide measured partitions/parameters to producer and evaluator, then publish one receipt."""
    from .primitives import build, metrics, read, snapshot, validate

    root = Path(root).resolve()
    spec = read(root, spec_path)
    design, parameters, validator = _definition(root, spec)
    vspec = design.get("validation_spec", "results/validation-spec.json")
    comparison = design.get("comparison")
    if comparison and path_in(root, comparison["baseline_registry"]) == path_in(root, registry_path):
        raise ValueError("Candidate registry must preserve a distinct baseline registry")
    # Generated metric files are outputs, so only immutable evaluator inputs enter the pre-run check.
    outputs = {item["source"] for item in spec["metrics"]}
    immutable = _immutable(spec, design, validator, spec_path)
    if path_in(root, registry_path) in {path_in(root, name) for name in immutable | outputs}:
        raise ValueError("Registry output cannot overwrite experiment evidence")
    before = _inputs(root, immutable)
    observed = {}
    started = datetime.now(timezone.utc).isoformat()
    execution_id = uuid.uuid4().hex
    with tempfile.TemporaryDirectory(prefix="fma-execution-") as directory:
        materialized = {}
        for name, declaration in design["partitions"].items():
            facts, rows, payload, suffix = _rows(root, declaration, design["time_mode"])
            if design["time_mode"] == "temporal" and facts["role"] in {"fit", "select"}:
                upper, decision = _ordered(facts["time_max"], design["decision_at"])
                if upper > decision:
                    raise ValueError("Actual fit/selection data exceeds replay decision_at: "+name)
            for unit in (design["experimental_unit"], design["resampling_unit"]):
                if not unit or any(unit not in item or item[unit] in (None, "") for item in rows):
                    raise ValueError("Experimental/resampling unit must name an actual partition column")
            facts["experimental_unit"] = design["experimental_unit"]
            facts["resampling_unit"] = design["resampling_unit"]
            facts["resampling_counts"] = dict(sorted(Counter(json.dumps(item[design["resampling_unit"]],
                                                      ensure_ascii=False, sort_keys=True) for item in rows).items()))
            observed[name] = facts
            target = Path(directory) / (name+suffix)
            target.write_bytes(payload)
            materialized[name] = target
        supplied_parameters = Path(directory) / "parameters.json"
        supplied_parameters.write_bytes(path_in(root, design["parameters"]).read_bytes())
        producer_argv = [sys.executable, "-B", str(path_in(root, design["producer"][0]))] + _expand(
            root, design["producer"][1:], materialized, supplied_parameters, spec)
        timeout = design.get("timeout_seconds", 120)
        if type(timeout) is not int or not 1 <= timeout <= 300:
            raise ValueError("Execution timeout must be 1..300 seconds")
        child_env = {**os.environ, "PYTHONUTF8": "1"}
        completed = subprocess.run(
            producer_argv,
            cwd=root,
            env=child_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
        if completed.returncode:
            raise ValueError("Producer process failed: "+completed.stderr[-1500:])
        if before != _inputs(root, immutable):
            raise ValueError("Producer changed a declared immutable input")
        producer_values = metrics(root, spec)
        produced = _inputs(root, outputs)
        evaluator_argv = _expand(root, design["evaluator"]["argv"], materialized, supplied_parameters, spec)
        receipt = validate(root, vspec, arguments=evaluator_argv)
        if receipt["status"] != "PASS":
            raise ValueError("Common evaluator failed")
        if before != _inputs(root, immutable) or produced != _inputs(root, outputs):
            raise ValueError("Execution inputs or outputs changed during evaluation")
        for name, target in materialized.items():
            if sha(target) != observed[name]["provided_sha256"]:
                raise ValueError("A process changed its provided partition")
        if sha(supplied_parameters) != before[design["parameters"]]:
            raise ValueError("A process changed its provided parameters")
        evaluation = observed[design["evaluator"]["partition"]]
        execution = dict(schema_version=VERSION, writer=WRITER, execution_id=execution_id,
                         workflow_run_id=os.environ.get("FMA_WORKFLOW_RUN_ID"),
                         workflow_source_digest=os.environ.get("FMA_SOURCE_DIGEST"),
                         stage=os.environ.get("FMA_STAGE"), started_at=started,
                         finished_at=datetime.now(timezone.utc).isoformat(), returncode=completed.returncode,
                         producer_argv=producer_argv, time_mode=design["time_mode"], decision_at=design.get("decision_at"),
                         inputs=before, parameters=dict(source=design["parameters"],
                         sha256=before[design["parameters"]], values=parameters), partitions=observed,
                         provided_paths={name: str(path) for name, path in materialized.items()},
                         provided_parameters=str(supplied_parameters), validation=receipt,
                         evaluator=dict(script=validator["script"], sha256=before[validator["script"]],
                         argv=receipt["argv"], inputs={name: before[name] for name in validator["inputs"]
                         if name not in outputs}, partition=design["evaluator"]["partition"],
                         validation_sha256=_digest(receipt),
                         checks=receipt["checks"], case_counts=evaluation["case_counts"]),
                         result_sha256=produced, metric_values_sha256=_digest(producer_values),
                         declaration_sha256=_digest(design), snapshot=snapshot(root, list(immutable | outputs)),
                         source_kind_declaration=design["source_kind"],
                         source_authentication="declared_source_only")
    registry = build(root, spec_path, registry_path=registry_path, _execution=execution, _write=False)
    status = execution_report(root, spec=spec, registry=registry)
    if status["status"] != "PASS":
        # Failed comparisons never publish a fresh certified registry.
        raise ValueError("; ".join(status["issues"]))
    write_json(path_in(root, registry_path), registry)
    return registry


def _verify(root, spec, registry):
    from .primitives import check_rows, metrics, snapshot

    receipt = registry.get("execution")
    if (not isinstance(receipt, dict) or type(receipt.get("schema_version")) is not int
            or receipt["schema_version"] != VERSION or receipt.get("writer") != WRITER):
        return "UNVERIFIED", ["Missing supported runner execution receipt"]
    if not receipt.get("execution_id") or receipt.get("returncode") != 0:
        return "UNVERIFIED", ["No successful producer execution"]
    if not re.fullmatch(r"[0-9a-f]{32}", receipt["execution_id"]):
        return "UNVERIFIED", ["Malformed runner execution ID"]
    start, end = datetime.fromisoformat(receipt["started_at"]), datetime.fromisoformat(receipt["finished_at"])
    if start.tzinfo is None or end.tzinfo is None or end < start:
        return "UNVERIFIED", ["Malformed runner wall-clock interval"]
    try:
        if receipt["inputs"] != _inputs(root, list(receipt["inputs"])):
            return "FAIL", ["Execution input/program/parameter version changed"]
    except OSError:
        return "FAIL", ["Execution input/program/parameter file is missing"]
    design, parameters, validator = _definition(root, spec)
    issues = []
    outputs = {item["source"] for item in spec["metrics"]}
    immutable = _immutable(spec, design, validator, registry["spec"])
    if receipt["inputs"] != _inputs(root, immutable) or receipt["snapshot"] != snapshot(root, list(immutable | outputs)):
        issues.append("Execution input/program/parameter version changed")
    if _digest(receipt["parameters"]["values"]) != _digest(parameters) or receipt["declaration_sha256"] != _digest(design):
        issues.append("Execution declaration or actual parameters changed")
    if receipt["time_mode"] != design["time_mode"] or receipt["decision_at"] != design.get("decision_at"):
        issues.append("Executed replay decision_at differs")
    if receipt["parameters"]["source"] != design["parameters"] or receipt["parameters"]["sha256"] != receipt["inputs"][design["parameters"]]:
        issues.append("Actual parameter file binding differs")
    if receipt["result_sha256"] != _inputs(root, outputs) or receipt["metric_values_sha256"] != _digest(metrics(root, spec)):
        issues.append("Executed metric outputs changed")
    if receipt["source_kind_declaration"] != design["source_kind"] or receipt["source_authentication"] != "declared_source_only":
        issues.append("Source kind cannot authenticate observed data")
    for name, declaration in design["partitions"].items():
        actual, rows, _, _ = _rows(root, declaration, design["time_mode"])
        actual["experimental_unit"], actual["resampling_unit"] = design["experimental_unit"], design["resampling_unit"]
        actual["resampling_counts"] = dict(sorted(Counter(json.dumps(item[design["resampling_unit"]],
                                                        ensure_ascii=False, sort_keys=True) for item in rows).items()))
        if receipt["partitions"].get(name) != actual:
            issues.append("Actual partition/case IDs differ: "+name)
        if design["time_mode"] == "temporal" and declaration["role"] in {"fit", "select"}:
            upper, decision = _ordered(actual["time_max"], design["decision_at"])
            if upper > decision:
                issues.append("Actual fit/selection time exceeds replay decision_at: "+name)
    validation = receipt["validation"]
    check_rows(validation["checks"], validator["checks_required"])
    needed = set(validator["inputs"] + [validator["script"], design.get("validation_spec", "results/validation-spec.json")])
    needed.update(spec["inputs"] + [item["source"] for item in spec["metrics"]])
    if (validation["status"] != "PASS" or not all(item["passed"] for item in validation["checks"])
            or not needed <= set(validation["snapshot"])
            or validation["snapshot"] != snapshot(root, list(validation["snapshot"]))):
        issues.append("Stored actual evaluator validation is failed, incomplete or stale")
    evaluator = receipt["evaluator"]
    evaluation = receipt["partitions"][design["evaluator"]["partition"]]
    expected_inputs = {name: receipt["inputs"][name] for name in validator["inputs"] if name not in outputs}
    expected_argv = [validation["argv"][0], "-B", str(path_in(root, validator["script"]))] + _expand(
        root, design["evaluator"]["argv"], receipt["provided_paths"], receipt["provided_parameters"], spec)
    if (validation["spec"] != design.get("validation_spec", "results/validation-spec.json")
            or evaluator["validation_sha256"] != _digest(validation)
            or evaluator["script"] != validator["script"]
            or evaluator["sha256"] != receipt["inputs"][validator["script"]]
            or evaluator["inputs"] != expected_inputs or evaluator["checks"] != validation["checks"]
            or evaluator["argv"] != validation["argv"] or validation["argv"] != expected_argv
            or evaluator["partition"] != design["evaluator"]["partition"]
            or evaluator["case_counts"] != evaluation["case_counts"]):
        issues.append("Actual common evaluator receipt binding differs")
    expected_producer = [receipt["producer_argv"][0], "-B", str(path_in(root, design["producer"][0]))] + _expand(
        root, design["producer"][1:], receipt["provided_paths"], receipt["provided_parameters"], spec)
    if receipt["producer_argv"] != expected_producer:
        issues.append("Actual producer argv binding differs")
    if receipt["producer_argv"][0] != validation["argv"][0]:
        issues.append("Producer and evaluator interpreter binding differs")
    return ("FAIL", issues) if issues else ("PASS", [])


def _compare(root, spec, registry):
    from .primitives import read

    comparison = spec["experiment"].get("comparison")
    if not comparison:
        return []
    baseline_path = comparison["baseline_registry"]
    baseline = read(root, baseline_path)
    base_spec = read(root, baseline["spec"])
    status, problems = _verify(root, base_spec, baseline)
    if status == "UNVERIFIED":
        raise ValueError("Baseline execution is unverified: "+"; ".join(problems))
    if status != "PASS":
        return ["Baseline execution is not current: "+"; ".join(problems)]
    current, previous = registry["execution"], baseline["execution"]
    problems = []
    if current["execution_id"] == previous["execution_id"]:
        problems.append("Comparison requires distinct actual executions")
    if base_spec["problem_id"] != spec["problem_id"]:
        problems.append("Comparison problem_id differs")
    old_units = {item["id"]: item["unit"].strip() for item in base_spec["metrics"]}
    for item in spec["metrics"]:
        metric_id, unit = item["id"], item["unit"].strip()
        if metric_id in old_units and unit != old_units[metric_id]:
            problems.append(f"Comparison metric unit differs for {metric_id}: {old_units[metric_id]!r} vs {unit!r}")
    left, right = current["evaluator"], previous["evaluator"]
    if spec["experiment"]["evaluator"]["argv"] != base_spec["experiment"]["evaluator"]["argv"]:
        problems.append("Comparison common evaluator argv template differs")
    for key in ("sha256", "inputs", "case_counts", "checks"):
        if key == "checks":
            if {item["id"] for item in left[key]} != {item["id"] for item in right[key]}:
                problems.append("Comparison evaluator coverage differs")
        elif left[key] != right[key]:
            problems.append("Comparison common evaluator/input/case IDs differ: "+key)
    left_partition = current["partitions"][left["partition"]]
    right_partition = previous["partitions"][right["partition"]]
    for key in ("rows_sha256", "experimental_unit", "resampling_unit", "resampling_counts"):
        if left_partition[key] != right_partition[key]:
            problems.append("Comparison evaluation partition/unit differs: "+key)
    controlled = {name: item for name, item in current["partitions"].items()
                  if item["role"] in {"fit", "select"}}
    baseline_controlled = {name: item for name, item in previous["partitions"].items()
                           if item["role"] in {"fit", "select"}}
    if controlled.keys() != baseline_controlled.keys():
        problems.append("Comparison fit/selection partition names differ")
    for name in controlled.keys() & baseline_controlled.keys():
        for key in ("role", "count", "rows_sha256", "case_column", "case_counts", "case_order_sha256",
                    "time_mode", "time_column", "time_min", "time_max",
                    "experimental_unit", "resampling_unit", "resampling_counts"):
            if controlled[name].get(key) != baseline_controlled[name].get(key):
                problems.append("Comparison fit/selection partition differs: "+name+"."+key)
    old, new = previous["parameters"]["values"], current["parameters"]["values"]
    changed = {key for key in old.keys() | new.keys()
               if (key in old) != (key in new) or _digest(old.get(key)) != _digest(new.get(key))}
    allowed = comparison.get("allowed_changes", [])
    fixed = comparison.get("held_fixed", [])
    if (not isinstance(allowed, list) or not isinstance(fixed, list)
            or any(not isinstance(key, str) or not key for key in allowed + fixed)
            or set(allowed) & set(fixed)):
        problems.append("Comparison needs disjoint allowed_changes/held_fixed")
    elif changed - set(allowed) or changed & set(fixed) or any(key not in old or key not in new for key in fixed):
        problems.append("Actual parameter change violates held_fixed/allowed_changes")
    if current["time_mode"] != previous["time_mode"] or current["decision_at"] != previous["decision_at"]:
        problems.append("Comparison replay decision_at differs")
    return problems


def execution_report(root, *, spec=None, registry=None):
    """Report execution coverage; source authenticity remains a domain review obligation."""
    from .primitives import read

    root = Path(root).resolve()
    try:
        if spec is None:
            if registry is None and (root / "results/registry.json").is_file():
                registry = read(root, "results/registry.json")
            if registry is not None:
                spec = read(root, registry["spec"])
            if spec is None or "experiment" not in spec:
                default = root / "results/metric-spec.json"
                if default.is_file():
                    current = read(root, "results/metric-spec.json")
                    if "experiment" in current or spec is None:
                        spec = current
                        if registry is not None and registry["spec"] != "results/metric-spec.json":
                            registry = None
            if spec is None:
                spec = {}
        if "experiment" not in spec:
            status, issues, required = "NOT_APPLICABLE", [], False
            reason = "legacy_result_scope"
        elif (not isinstance(spec["experiment"], dict) or type(spec["experiment"].get("schema_version")) is not int
              or spec["experiment"]["schema_version"] != VERSION):
            status, issues, required = "UNVERIFIED", ["Unsupported experiment schema_version"], True
            reason = issues[0]
        elif registry is None:
            status, issues, required = "UNVERIFIED", ["Missing runner registry"], True
            reason = issues[0]
        else:
            status, issues = _verify(root, spec, registry)
            if status == "PASS":
                issues += _compare(root, spec, registry)
                if issues:
                    status = "FAIL"
            required = True
            reason = "; ".join(issues) if issues else "runner_inputs_partitions_and_evaluator_match"
    except (OSError, ValueError, KeyError, IndexError, TypeError, AttributeError) as exc:
        status, issues, required = "UNVERIFIED", ["Execution evidence unavailable: "+str(exc)], True
        reason = issues[0]
    coverage = [row("result_execution", "result_execution", status, reason, required=required)]
    record_many(coverage)
    return dict(status=status, issues=issues, coverage=coverage)


def execution_enabled(root):
    """Let an explicit experiment require coverage even without the optional legacy switch."""
    from .primitives import read

    root = Path(root)
    candidates = ["results/metric-spec.json"]
    try:
        registry = read(root, "results/registry.json")
        if "execution" in registry:
            return True
        candidates.append(registry["spec"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    for path in candidates:
        try:
            if "experiment" in read(root, path):
                return True
        except (OSError, ValueError, TypeError):
            continue
    return False
