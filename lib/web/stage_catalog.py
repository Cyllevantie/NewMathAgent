"""Read stage metadata without loading the driver; synchronize its presentation copies."""
import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REQUIRED = {"id", "name", "skill", "report", "gate"}
UI_ALIASES = {"intake": "读题"}


class StageCatalogError(ValueError):
    """The authoritative stage literal or a derived view cannot be read safely."""


def load_stages(source=None):
    """Return the driver's literal metadata without executing any source code."""
    source = Path(source) if source is not None else ROOT / "lib/web/server.py"
    try:
        tree = ast.parse(source.read_bytes().decode("utf-8-sig"), filename=str(source))
    except (OSError, UnicodeError, SyntaxError) as exc:
        raise StageCatalogError(f"Cannot read stage source {source}: {exc}") from exc
    assignments = [node for node in tree.body
                   if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign))
                   and any(isinstance(target, ast.Name) and target.id == "STAGES"
                           for target in (node.targets if isinstance(node, ast.Assign)
                                          else [node.target]))]
    if len(assignments) != 1:
        raise StageCatalogError("STAGES must have exactly one literal assignment")
    node = assignments[0]
    if not isinstance(node, ast.Assign) or len(node.targets) != 1 or not isinstance(node.value, ast.List):
        raise StageCatalogError("STAGES must be a literal list assignment")
    if not node.value.elts:
        raise StageCatalogError("STAGES must not be empty")
    for entry in node.value.elts:
        if not isinstance(entry, ast.Dict):
            raise StageCatalogError("Each stage must be a literal dictionary")
        keys = [key.value for key in entry.keys if isinstance(key, ast.Constant)
                and isinstance(key.value, str)]
        if len(keys) != len(entry.keys) or len(keys) != len(set(keys)):
            raise StageCatalogError("Stage keys must be distinct string literals")
    try:
        stages = ast.literal_eval(node.value)
    except (ValueError, TypeError, SyntaxError) as exc:
        raise StageCatalogError("STAGES contains a nonliteral value") from exc
    ids, skills = set(), set()
    for index, stage in enumerate(stages):
        missing, unknown = REQUIRED - stage.keys(), stage.keys() - REQUIRED
        if missing or unknown:
            raise StageCatalogError(f"Stage {index}: missing fields {sorted(missing)}; unknown fields {sorted(unknown)}")
        for key in REQUIRED - {"gate"}:
            if not isinstance(stage[key], str) or not stage[key].strip():
                raise StageCatalogError(f"Stage {index}: {key} must be a nonempty string")
        sid, skill, gate = stage["id"], stage["skill"], stage["gate"]
        if sid in ids or skill in skills:
            raise StageCatalogError(f"Duplicate stage id or skill: {sid} / {skill}")
        if not re.fullmatch(r"[a-z][a-z0-9_-]*", sid):
            raise StageCatalogError(f"Invalid stage id: {sid}")
        if gate is not None and (not isinstance(gate, str) or not gate.strip()):
            raise StageCatalogError(f"Stage {sid}: gate must be null or a nonempty string")
        ids.add(sid)
        skills.add(skill)
    for stage in stages:
        gate = stage["gate"]
        if gate is not None and (gate.count("->") != 1 or gate.split("->")[1].strip() not in ids):
            raise StageCatalogError(f"Stage {stage['id']}: unknown gate target in {gate!r}")
    return stages


def stage_ids(stages=None):
    """Return runtime order from the authoritative metadata."""
    return [stage["id"] for stage in (load_stages() if stages is None else stages)]


def stage_skills(stages=None):
    """Return skill directories in runtime order."""
    return [stage["skill"] for stage in (load_stages() if stages is None else stages)]


def stage_labels(stages=None):
    """Return UI labels; display aliases never enter the runtime stage dictionaries."""
    stages = load_stages() if stages is None else stages
    return {stage["id"]: f"{_number(index)} {UI_ALIASES.get(stage['id'], stage['name'])}"
            for index, stage in enumerate(stages)}


def _number(index):
    """Format the UI's existing circled numbers."""
    return "⓪" if index == 0 else chr(0x2460 + index - 1) if index <= 20 else str(index)


def gate_ids(stages=None):
    """Return gate ids in runtime order."""
    return [stage["id"] for stage in (load_stages() if stages is None else stages) if stage["gate"]]


def frontend_block(stages=None):
    """Render synchronous single-line constants used by the existing frontend fixtures."""
    stages = load_stages() if stages is None else stages
    values = {"STAGE_ORDER": stage_ids(stages), "STAGE_NAME": stage_labels(stages),
              "STAGE_GATE": dict.fromkeys(gate_ids(stages), 1)}
    return "\n".join(f"const {name}={json.dumps(value, ensure_ascii=False, separators=(',', ':'))};"
                     for name, value in values.items())


def generated_outputs(root):
    """Return expected presentation files, preserving all unmanaged text and newlines."""
    if __package__:
        from .stage_documents import StageDocumentError, derive_documents, validate_reading_map
    else:
        from stage_documents import StageDocumentError, derive_documents, validate_reading_map

    root = Path(root)
    stages = load_stages(root / "lib/web/server.py")
    try:
        validate_reading_map(root, stages)
        outputs = derive_documents(root, stages)
        relative = "lib/web/static/index.html"
        text = (root / relative).read_bytes().decode("utf-8")
        for line in frontend_block(stages).splitlines():
            name = line.split("=", 1)[0].removeprefix("const ")
            pattern = rf"(?m)^const {name}=[^\r\n]*?;"
            if len(re.findall(pattern, text)) != 1:
                raise StageCatalogError(f"{relative}: expected one {name} constant")
            text = re.sub(pattern, lambda match: line, text)
        outputs[relative] = text
        return outputs
    except (OSError, UnicodeError, StageDocumentError) as exc:
        raise StageCatalogError(str(exc)) from exc


def sync(root, write=False):
    """List drift; write only changed derived files when explicitly requested."""
    root = Path(root)
    outputs = generated_outputs(root)
    changed = [relative for relative, text in outputs.items()
               if (root / relative).read_bytes() != text.encode("utf-8")]
    if write:
        for relative in changed:
            (root / relative).write_bytes(outputs[relative].encode("utf-8"))
    return changed


def main(argv=None):
    """Check derived views without writes, or update their managed metadata."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    try:
        changed = sync(args.root, write=args.write)
    except StageCatalogError as exc:
        print(f"Stage catalog error: {exc}", file=sys.stderr)
        return 2
    for relative in changed:
        print(f"{'Updated' if args.write else 'Drift'}: {relative}")
    if not changed:
        print("Stage catalog is synchronized")
    return 1 if changed and args.check else 0


if __name__ == "__main__":
    raise SystemExit(main())
