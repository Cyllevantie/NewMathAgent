"""Tests for M3.3 self-contained contest packages (cumcm, mcm, apmcm), paper_structure, and XeLaTeX."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from core.contracts.app_paths import AppPaths
from core.workspace.manager import WorkspaceManager
from lib.paper_structure import assemble


def test_all_three_contest_packages_profiles_and_writing_guides() -> None:
    """Verify cumcm, mcm, and apmcm packages load valid ContestProfiles and <=6 KB writing guides."""
    paths = AppPaths.default()
    mgr = WorkspaceManager(paths)

    expected = {
        "cumcm": ("zh", 160.0, "standalone_pdf", "zh"),
        "mcm": ("en", 159.3, "in_paper", "en"),
        "apmcm": ("en", 146.3, "standalone_pdf", "en"),
    }
    for cid, (lang, width_mm, ai_mode, comment_lang) in expected.items():
        pkg = paths.contest_template_dir(cid)
        assert (pkg / "profile.json").is_file()
        assert (pkg / "writing_guide.md").is_file()
        assert (pkg / "roles.json").is_file()
        assert (pkg / "structure.default.json").is_file()
        assert (pkg / "latex" / "main.tex").is_file()

        guide_bytes = len((pkg / "writing_guide.md").read_bytes().replace(b"\r\n", b"\n"))
        assert 200 <= guide_bytes <= 6 * 1024

        prof = mgr.resolve_contest_profile(cid)
        assert prof.lang == lang
        assert prof.page_width_mm == width_mm
        assert prof.ai_statement_mode == ai_mode
        assert prof.code_comment_lang == comment_lang


def test_contest_page_policy_and_contents_roles_match_official_standards() -> None:
    """CUMCM body <=30 excluding abstract/appendix; MCM/APMCM both require Contents and keep 25-page rules."""
    from core.workspace.manager import DEFAULT_CONTEST_PROFILES
    from lib.publication.prepare import _policy

    paths = AppPaths.default()

    def load(cid: str, name: str) -> dict:
        return json.loads((paths.contest_template_dir(cid) / name).read_text(encoding="utf-8"))

    assert DEFAULT_CONTEST_PROFILES["cumcm"].page_limit == 30
    assert DEFAULT_CONTEST_PROFILES["mcm"].page_limit == 25
    assert DEFAULT_CONTEST_PROFILES["apmcm"].page_limit == 25

    cumcm_profile = load("cumcm", "profile.json")
    assert cumcm_profile["page_limit"] == 30
    cumcm_policy = _policy(cumcm_profile, load("cumcm", "structure.default.json"))
    assert cumcm_policy["max_counted_pages"] == 30
    assert cumcm_policy["target_counted_pages"] == 30
    assert "min_counted_pages" not in cumcm_policy  # page count is a ceiling, never a minimum KPI
    assert cumcm_policy["counted_kinds"] == ["ai_statement", "body", "references"]
    assert "contents" not in load("cumcm", "roles.json")["roles"]
    assert "contents" not in load("cumcm", "structure.default.json")["structure"]["order"]

    mcm_profile = load("mcm", "profile.json")
    assert mcm_profile["page_limit"] == 25
    mcm_policy = _policy(mcm_profile, load("mcm", "structure.default.json"))
    assert mcm_policy["max_counted_pages"] == 25
    assert "ai_statement" not in mcm_policy["counted_kinds"]
    assert {"summary", "contents", "body", "references", "appendix"} <= set(mcm_policy["counted_kinds"])
    mcm_contents = load("mcm", "roles.json")["roles"]["contents"]
    assert mcm_contents["required"] is True and mcm_contents["disablable"] is False
    assert "contents" in load("mcm", "structure.default.json")["structure"]["order"]

    apmcm_profile = load("apmcm", "profile.json")
    assert apmcm_profile["page_limit"] == 25
    apmcm_policy = _policy(apmcm_profile, load("apmcm", "structure.default.json"))
    assert apmcm_policy["max_counted_pages"] == 25
    assert apmcm_policy["counted_kinds"] == ["body", "references"]
    assert apmcm_policy["max_kind_pages"]["contents"] == 1
    assert apmcm_policy["max_kind_pages"]["summary"] == 1
    apmcm_contents = load("apmcm", "roles.json")["roles"]["contents"]
    assert apmcm_contents["required"] is True and apmcm_contents["disablable"] is False
    assert "contents" in load("apmcm", "structure.default.json")["structure"]["order"]


def test_page_classification_counts_only_standard_pages() -> None:
    """Verify counted page kinds per contest official page rules."""
    from lib.publication.checks import classify
    from lib.publication.prepare import _policy

    paths = AppPaths.default()

    def load(cid: str, name: str) -> dict:
        return json.loads((paths.contest_template_dir(cid) / name).read_text(encoding="utf-8"))

    def spans(*ranges: tuple[int, int, str]) -> dict:
        return {"schema_version": 1, "spans": [
            {"first": a, "last": b, "kind": k, "title": k} for a, b, k in ranges
        ]}

    cumcm = _policy(load("cumcm", "profile.json"), load("cumcm", "structure.default.json"))
    ok = classify(40, spans((1, 1, "abstract"), (2, 31, "body"), (32, 40, "appendix")), cumcm)
    assert ok["total_pages"] == 40 and ok["counted_pages"] == 30 and ok["over_limit"] == 0
    over = classify(41, spans((1, 1, "abstract"), (2, 32, "body"), (33, 41, "appendix")), cumcm)
    assert over["counted_pages"] == 31 and over["over_limit"] == 1
    short = classify(26, spans((1, 1, "abstract"), (2, 22, "body"), (23, 26, "appendix")), cumcm)
    assert short["counted_pages"] == 21 and short["over_limit"] == 0 and short["below_min"] == 0

    mcm = _policy(load("mcm", "profile.json"), load("mcm", "structure.default.json"))
    ok = classify(25, spans((1, 1, "summary"), (2, 2, "contents"), (3, 22, "body"),
                            (23, 23, "references"), (24, 25, "appendix")), mcm)
    assert ok["counted_pages"] == 25 and ok["over_limit"] == 0
    over = classify(26, spans((1, 1, "summary"), (2, 2, "contents"), (3, 22, "body"),
                              (23, 23, "references"), (24, 26, "appendix")), mcm)
    assert over["counted_pages"] == 26 and over["over_limit"] == 1

    apmcm = _policy(load("apmcm", "profile.json"), load("apmcm", "structure.default.json"))
    ok = classify(37, spans((1, 1, "summary"), (2, 2, "contents"), (3, 27, "body"),
                            (28, 37, "appendix")), apmcm)
    assert ok["counted_pages"] == 25 and ok["over_limit"] == 0
    over = classify(38, spans((1, 1, "summary"), (2, 2, "contents"), (3, 28, "body"),
                              (29, 38, "appendix")), apmcm)
    assert over["counted_pages"] == 26 and over["over_limit"] == 1


@pytest.mark.parametrize("contest_id", ["cumcm", "mcm", "apmcm"])
def test_paper_structure_assembles_all_contest_packages(contest_id: str, tmp_path: Path) -> None:
    """Verify lib.paper_structure builds paper-structure.tex and structure.json for each contest."""
    work_dir = tmp_path / "work"
    (work_dir / "reports").mkdir(parents=True)
    (work_dir / "reports" / "INTAKE.json").write_text(
        json.dumps({"problem": {"subquestions": ["Q1", "Q2", "Q3"], "file": "Problem B"}}),
        encoding="utf-8",
    )

    out_dir = work_dir / "paper"
    out_dir.mkdir(parents=True)
    plan = assemble(work_dir, template=contest_id, out_dir=out_dir)

    assert plan["template"] == contest_id
    assert plan["problem_count"] == 3
    tex_path = out_dir / "paper-structure.tex"
    json_path = out_dir / "structure.json"
    assert tex_path.is_file()
    assert json_path.is_file()
    tex = tex_path.read_text(encoding="utf-8")
    assert "\\input{" in tex


@pytest.mark.parametrize("contest_id", ["cumcm", "mcm", "apmcm"])
def test_xelatex_compiles_starter_contest_templates(contest_id: str, tmp_path: Path) -> None:
    """Verify real XeLaTeX compiles CUMCM (zh), MCM (en), and APMCM (en) starter packages into PDF."""
    xelatex = shutil.which("xelatex")
    if not xelatex:
        pytest.skip("xelatex not installed on PATH")

    paths = AppPaths.default()
    src_latex = paths.contest_template_dir(contest_id) / "latex"
    paper_dir = tmp_path / f"paper_{contest_id}"
    shutil.copytree(src_latex, paper_dir)

    proc = subprocess.run(
        [xelatex, "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
        cwd=str(paper_dir),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
    )
    assert proc.returncode == 0, f"xelatex failed for {contest_id}:\n{proc.stdout[-1200:]}\n{proc.stderr[-600:]}"
    pdf = paper_dir / "main.pdf"
    assert pdf.is_file() and pdf.stat().st_size > 2_000


@pytest.mark.parametrize("contest_id", ["mcm", "apmcm"])
def test_english_latex_typography_stack_is_available(contest_id: str) -> None:
    """The English templates ship the XeLaTeX-safe typography stack and callout macros."""
    paths = AppPaths.default()
    latex = paths.contest_template_dir(contest_id) / "latex"
    preamble = (latex / "base" / "preamble.tex").read_text(encoding="utf-8")
    macros = (latex / "base" / "macros.tex").read_text(encoding="utf-8")
    for token in (
        "microtype", "setspace", "mathtools", "unicode-math", "siunitx", "empheq",
        "tabularx", "threeparttable", "makecell", "gradbars", "diagbox", "tabularray",
        "rotating", "cancel", "mhchem", "algorithm2e", "listings", "tcolorbox", "natbib",
        "xurl", "hyperref",
    ):
        assert token in preamble, f"{contest_id} preamble missing {token}"
    assert "XITS Math" in preamble
    assert "forest" not in preamble and "NMAtikz" not in preamble
    assert "subcaption" not in preamble and "pgfplots" not in preamble
    assert "numberstyle" in preamble and "numbers=left" in preamble
    for box in ("newtcolorbox{keyfinding}", "newtcolorbox{limitation}", "newtcolorbox{reproducibility}"):
        assert box in macros, f"{contest_id} macros missing {box}"
    assert r"providecommand{\cref}" in preamble


def test_apmcm_assembles_code_listings_and_loads_result_values(tmp_path: Path) -> None:
    """APMCM assemble/check must generate and validate code-listings.tex, and main.tex must input result-values.tex."""
    from lib.paper_structure import check as check_structure

    work_dir = tmp_path / "work"
    (work_dir / "reports").mkdir(parents=True)
    (work_dir / "code").mkdir(parents=True)
    (work_dir / "code" / "problem_1.py").write_text("print('ok')\n", encoding="utf-8")
    (work_dir / "reports" / "INTAKE.json").write_text(
        json.dumps({"problem": {"subquestions": ["Q1", "Q2"], "file": "Problem A"}}),
        encoding="utf-8",
    )
    paths = AppPaths.default()
    out_dir = work_dir / "paper"
    shutil.copytree(paths.contest_template_dir("apmcm") / "latex", out_dir)
    main_tex = (out_dir / "main.tex").read_text(encoding="utf-8")
    assert r"\IfFileExists{result-values.tex}{\input{result-values.tex}}{}" in main_tex

    plan = assemble(work_dir, template="apmcm", out_dir=out_dir)
    assert plan["template"] == "apmcm"
    listings = out_dir / "code-listings.tex"
    assert listings.is_file()
    assert "../code/problem_1.py" in listings.read_text(encoding="utf-8")
    res = check_structure(work_dir, out_dir=out_dir)
    assert res["status"] == "PASS", res


def test_english_base_template_mirrors_stay_byte_identical() -> None:
    """_en_base, mcm/latex/base, and apmcm/latex/base preamble/macros must never drift."""
    import hashlib

    paths = AppPaths.default()
    for fname in ("preamble.tex", "macros.tex"):
        digests = {}
        for rel in ("_en_base", "mcm/latex/base", "apmcm/latex/base"):
            fp = paths.templates_dir / rel / fname
            assert fp.is_file(), f"Missing template mirror: {fp}"
            digests[rel] = hashlib.sha256(fp.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        assert len(set(digests.values())) == 1, f"Template mirror drift in {fname}: {digests}"
