from pathlib import Path
from xml.etree import ElementTree

from core.runner.latex_runtime import _windows_texlive_fonts, xelatex_failure


def test_incomplete_texlive_font_layout_gets_a_project_local_cache(tmp_path: Path) -> None:
    install = tmp_path / "portable TeX & fonts"
    (install / "texmf-dist" / "fonts" / "opentype").mkdir(parents=True)
    executable = install / "bin" / "windows" / "xelatex.exe"
    executable.parent.mkdir(parents=True)
    executable.touch()
    cache = tmp_path / "project-logs"
    env: dict[str, str] = {}

    _windows_texlive_fonts(str(executable), env, cache)

    assert Path(env["TEXMFVAR"], "fonts", "cache").is_dir()
    config = Path(env["FONTCONFIG_FILE"])
    assert config.is_relative_to(cache)
    directories = [node.text for node in ElementTree.parse(config).findall("dir")]
    assert (install / "texmf-dist" / "fonts" / "opentype").as_posix() in directories
    assert not (install / "texmf-var").exists()
    timestamp = config.stat().st_mtime_ns
    _windows_texlive_fonts(str(executable), {}, cache)
    assert config.stat().st_mtime_ns == timestamp


def test_healthy_texlive_font_configuration_is_preserved(tmp_path: Path) -> None:
    install = tmp_path / "texlive"
    (install / "texmf-dist").mkdir(parents=True)
    fonts = install / "texmf-var" / "fonts"
    (fonts / "cache").mkdir(parents=True)
    (fonts / "conf").mkdir()
    (fonts / "conf" / "fonts.conf").touch()
    cache = tmp_path / "logs"
    env: dict[str, str] = {}

    _windows_texlive_fonts(str(install / "bin" / "windows" / "xelatex.exe"), env, cache)

    assert not env and not cache.exists()


def test_xelatex_failure_reports_fontconfig_stderr() -> None:
    failure = xelatex_failure("(article.cls)\n(size12.clo)", "Fontconfig error: cannot load config", 5)
    assert failure == "Fontconfig error: cannot load config"
