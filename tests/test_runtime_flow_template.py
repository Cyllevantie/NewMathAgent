"""Exercise local contest package creation, assembly and rejection paths."""

import json
import shutil
from pathlib import Path

import pytest

from core.contracts.app_paths import AppPaths
from core.templates.template_ingest import ingest_custom_template
from core.workspace.manager import WorkspaceManager, UploadedFile
from lib.paper_structure import assemble


def test_custom_template_compiles_and_loads_as_workspace_package(tmp_path: Path) -> None:
    if not shutil.which("xelatex"):
        pytest.skip("XeLaTeX is required for template verification.")
    app = AppPaths(tmp_path / "app")
    source = tmp_path / "source"
    entry = source / "starter" / "contest.tex"
    entry.parent.mkdir(parents=True)
    tex = (
        "\\documentclass[a4paper]{article}\n\\usepackage[margin=25mm]{geometry}\n"
        "\\begin{document}\n\\input{intro}\n\\end{document}\n"
    )
    entry.write_text(tex, encoding="utf-8")
    (entry.parent / "intro.tex").write_text("A valid paper.", encoding="utf-8")
    result = ingest_custom_template(source, app.templates_dir, template_id="trial", ai_statement_mode="in_paper")
    assert result["compilation"]["verified"] and result["compilation"]["pages"] == 1
    assert result["manifest"]["page_width_mm"] == pytest.approx(160, abs=0.1)
    assert entry.read_text(encoding="utf-8") == tex
    package = app.contest_template_dir("trial")
    assert (package / "latex/main.tex").is_file()
    assert (package / "writing_guide.md").stat().st_size <= 6144
    assert not list(package.rglob("*.log")) and not list(package.rglob("*.aux"))
    mgr = WorkspaceManager(app)
    profile = mgr.resolve_contest_profile("trial")
    assert profile.contest_id == "trial" and profile.lang == "en"
    assert "AI使用说明" not in profile.delivery_allowlist
    assert mgr.create_workspace("Demo", contest="trial", uploaded_files=[UploadedFile(relative_path="problem.txt", content=b"Problem statement")]).contest_profile == profile
    plan = assemble(app.root, template="trial")
    assert plan["template"] == "trial" and plan["inputs"]
    with pytest.raises(FileExistsError):
        ingest_custom_template(source, app.templates_dir, template_id="trial")
    roles = package / "roles.json"
    roles.write_text(json.dumps({"template": "different", "roles": {}}), encoding="utf-8")
    with pytest.raises(ValueError):
        mgr.resolve_contest_profile("trial")


@pytest.mark.parametrize("contents", [
    "% \\documentclass{article}\nNot a document.",
    "\\documentclass{article}\n\\begin{document}\\MissingCommandXYZ\\end{document}",
    "\\documentclass{article}\n\\begin{document}\\end{document}",
])
def test_invalid_template_never_installs(tmp_path: Path, contents: str) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "main.tex").write_text(contents, encoding="utf-8")
    (source / "main.pdf").write_bytes(b"%PDF-1.6\nstale")
    root = tmp_path / "templates"
    with pytest.raises(ValueError):
        ingest_custom_template(source, root, template_id="trial")
    assert not root.exists() or not list(root.iterdir())


def test_import_rejects_overlapping_directories_and_invalid_ids(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "main.tex").write_text("\\documentclass{article}", encoding="utf-8")
    with pytest.raises(ValueError):
        ingest_custom_template(source, tmp_path / "templates", template_id="../trial")
